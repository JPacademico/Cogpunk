using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// A slammed weapon's shape, measured along its sprite's diagonal from the corner the game draws a swing from (game px at
	/// scale 1): where the hand holds it (<see cref="Grip"/>: 0 holds the corner itself, as the Metal Wrench), the striking
	/// head (<see cref="HeadStart"/> to <see cref="HeadEnd"/>, <see cref="HeadRadius"/> either side) and the shaft before it
	/// (<see cref="ShaftStart"/> to the head, <see cref="ShaftBelow"/> under the diagonal, <see cref="ShaftRadius"/> thick; 0:
	/// none), and the dust its strike throws off the ground.
	/// </summary>
	public readonly struct SlamShape
	{
		public readonly float Grip, HeadStart, HeadEnd, HeadRadius, ShaftStart, ShaftBelow, ShaftRadius;
		public readonly int ImpactDust;

		public SlamShape(float grip, float headStart, float headEnd, float headRadius, float shaftStart, float shaftBelow, float shaftRadius,
			int impactDust) {
			Grip = grip;
			HeadStart = headStart;
			HeadEnd = headEnd;
			HeadRadius = headRadius;
			ShaftStart = shaftStart;
			ShaftBelow = shaftBelow;
			ShaftRadius = shaftRadius;
			ImpactDust = impactDust;
		}
	}

	/// <summary>A melee weapon swung as <see cref="SlamSwing"/>'s overhead slam; <see cref="SlamSmearLayer"/> draws its smear.</summary>
	public interface ISlamWeapon
	{
		SlamShape Slam { get; }
	}

	/// <summary>
	/// The overhead slam: the Metal Wrench's since 2026-11-05b, the Macuahuitl's and the Jade Macuahuitl's since 0.31.0 (user,
	/// 2026-12-09: "the macuhatil weapons should use slam attack animation now (like the wrench)"). The weapon keeps vanilla's
	/// swing style (true melee: flasks, the Magma Stone, melee speed) and calls these from its hooks: <see cref="TurnToCursor"/>
	/// from <c>UseItem</c>, <see cref="Pose"/> from <c>UseStyle</c>, <see cref="Hitbox"/> from <c>UseItemHitbox</c> and <see
	/// cref="Hits"/> from <c>CanMeleeAttackCollideWithNPC</c>.
	/// <para>The curve is a function of how far the use has run (<see cref="Done"/>: attack speed scales it): lifted up and
	/// behind the head (<see cref="LiftEnd"/>), a held beat (<see cref="HangEnd"/>), brought down to the foot line (<see
	/// cref="ImpactAt"/>, eased in), a recoil off the ground (<see cref="BounceEnd"/>), then rest. The ground angle is where the
	/// head's lower edge meets the floor (<see cref="GroundAngle"/>), so a longer weapon lands flatter and further out. One-shot
	/// effects (the whoosh, the strike) fire when the use crosses a mark: once a swing, on every client, from the synced use.
	/// It turns only to the cursor's side, never to its angle: the strike is the foot line (the directional-swing rule's one
	/// exception, docs in the cogpunk-dev skill, section 3.3).</para>
	/// </summary>
	public static class SlamSwing
	{
		// fractions of the use; angles in the facing frame (radians, 0 ahead, + down)
		public const float LiftEnd = 0.2f, HangEnd = 0.26f, ImpactAt = 0.42f, BounceEnd = 0.54f;
		public const float RaisedAngle = -2.7f;           // up and behind the head
		public const float HangDrift = 0.06f;             // the wind-up's last inch further back
		public const float BounceLift = 0.14f;            // the recoil off the ground
		public const float RestMin = -0.5f, RestMax = 1.2f;

		private static readonly SoundStyle SwingSound = SoundID.Item1 with { Pitch = -0.45f, Volume = 0.9f };
		private static readonly SoundStyle ThudSound = SoundID.DD2_MonkStaffGroundImpact with { Pitch = -0.25f, Volume = 0.85f, MaxInstances = 3 };
		private static readonly SoundStyle WhiffSound = SoundID.DD2_MonkStaffGroundMiss with { Pitch = -0.2f, Volume = 0.6f, MaxInstances = 3 };

		/// <summary>0.1: how far <paramref name="player"/>'s use has run, <paramref name="ticksBack"/> ticks ago (every side counts
		/// the same synced ticks).</summary>
		public static float Done(Player player, int ticksBack = 0) {
			int max = Math.Max(1, player.itemAnimationMax);
			return 1f - (player.itemAnimation + ticksBack) / (float)max;
		}

		/// <summary>The owner turns to the cursor's side as every swing starts, auto-swing included (vanilla calls <c>UseItem</c> on
		/// every tick of a swing that shoots nothing, so only on its first: a turn mid-swing would flip the slam); the direction
		/// reaches the other clients with the player's controls, as vanilla's own turns do.</summary>
		public static void TurnToCursor(Player player) {
			if (player.whoAmI == Main.myPlayer && player.ItemAnimationJustStarted && !Main.dedServ) {
				player.ChangeDir(Main.MouseWorld.X >= player.Center.X ? 1 : -1);
			}
		}

		/// <summary>The facing-frame angle at which the head's lower edge meets the foot line: the hand rides the arm
		/// (<c>Player.GetFrontHandPosition</c>, Full: 10 px out along the arm, 2 px up, 3 px across it) and the head's end is
		/// <c>HeadEnd - Grip</c> further along the blade, so the edge's height below the arm's pivot is
		/// <c>(10 + L) sin a + (3 + W) cos a - 2</c>; that equals the pivot's height over the feet at
		/// <c>a = asin(D / R) - atan2(3 + W, 10 + L)</c>. Upright gravity (vanilla mirrors the pose after).</summary>
		public static float GroundAngle(Player player, in SlamShape shape, float scale) {
			float reach = 10f + (shape.HeadEnd - shape.Grip) * scale;
			float below = 3f + shape.HeadRadius * scale;
			float drop = (player.gravDir == -1f ? player.MountedCenter.Y - player.position.Y : player.position.Y + player.height - player.MountedCenter.Y) + 2f;
			float r = MathF.Sqrt(reach * reach + below * below);
			float angle = MathF.Asin(MathHelper.Clamp(drop / Math.Max(1f, r), -1f, 1f)) - MathF.Atan2(below, reach);
			return float.IsFinite(angle) ? MathHelper.Clamp(angle, RestMin, RestMax) : 0f;
		}

		/// <summary>The slam's facing-frame angle at <paramref name="done"/> of the use, landing on <paramref name="ground"/>.</summary>
		public static float Angle(float done, float ground) {
			if (done < LiftEnd) {
				return MathHelper.Lerp(ground, RaisedAngle, SwingPose.EaseOutCubic(SwingPose.Phase(done, 0f, LiftEnd)));
			}
			if (done < HangEnd) {
				return RaisedAngle - HangDrift * SwingPose.Phase(done, LiftEnd, HangEnd);
			}
			if (done < ImpactAt) {
				return MathHelper.Lerp(RaisedAngle - HangDrift, ground, SwingPose.EaseInCubic(SwingPose.Phase(done, HangEnd, ImpactAt)));
			}
			if (done < BounceEnd) {
				return ground - BounceLift * MathF.Sin(MathHelper.Pi * SwingPose.Phase(done, ImpactAt, BounceEnd));
			}
			return ground;
		}

		/// <summary>The slam's angle for <paramref name="player"/>, <paramref name="ticksBack"/> ticks ago.</summary>
		public static float Angle(Player player, in SlamShape shape, float scale, int ticksBack = 0) {
			return Angle(Done(player, ticksBack), GroundAngle(player, shape, scale));
		}

		/// <summary>Where the sprite's corner sits (the point the game draws a swing from) with the arm along <paramref
		/// name="facing"/>: the hand, moved back along the blade by the grip.</summary>
		public static Vector2 Corner(Player player, in SlamShape shape, float facing, float scale, out float itemRotation) {
			SwingPose.Compute(player, facing, out Vector2 hand, out itemRotation);
			return shape.Grip == 0f ? hand : hand - SwingPose.BladeDirection(player, facing) * (shape.Grip * scale);
		}

		/// <summary>Every side, from the weapon's <c>UseStyle</c>: poses this tick of the slam (the arm along the blade, the grip
		/// in the hand) and, on clients, plays the whoosh as it comes down and the strike as it lands.</summary>
		public static void Pose(Player player, in SlamShape shape, float scale) {
			float done = Done(player);
			float prev = Done(player, 1);
			float facing = Angle(done, GroundAngle(player, shape, scale));
			SwingPose.Apply(player, facing);
			if (shape.Grip != 0f) {
				Vector2 at = player.itemLocation - SwingPose.BladeDirection(player, facing) * (shape.Grip * scale);
				if (MathSafety.IsFinite(at)) {
					player.itemLocation = at;
				}
			}
			if (Main.dedServ) {
				return;
			}
			if (prev < HangEnd && done >= HangEnd) {
				SoundEngine.PlaySound(SwingSound, player.Center);          // the whoosh as it comes down
			}
			if (prev < ImpactAt && done >= ImpactAt) {
				Impact(player, shape, facing, scale);
			}
		}

		/// <summary>Clients: the head strikes the foot line. On the ground: the ground's own dust (vanilla's
		/// <c>Collision.HitTiles</c>), the weapon's sparks and a puff, a heavy thud, a small punch of the swinger's camera (behind
		/// the Screen Shake option); in the air: a whiff. <c>Collision.SolidCollision</c> and <c>HitTiles</c> clamp their tile
		/// ranges to the world (decompiled), so a swing at the world's edge is safe.</summary>
		private static void Impact(Player player, in SlamShape shape, float facing, float scale) {
			Vector2 head = SwingPose.BladePoint(player, player.itemLocation, facing, shape.HeadEnd * scale * 0.85f, shape.HeadRadius * scale * 0.6f);
			Vector2 probe = new(head.X - 8f, head.Y - 4f);
			if (!MathSafety.IsFinite(probe)) {
				return;
			}
			if (!Collision.SolidCollision(probe, 16, 12, true)) {
				SoundEngine.PlaySound(WhiffSound, head);
				return;
			}
			SoundEngine.PlaySound(ThudSound, head);
			if (CogpunkClientConfig.RollEffect()) {
				Collision.HitTiles(probe, new Vector2(0f, 3f), 16, 12);
				for (int i = 0; i < 5; i++) {
					if (SafeSpawn.TryNewDust(probe, 16, 8, shape.ImpactDust, out Dust spark)) {
						spark.velocity = new Vector2(Main.rand.NextFloat(-2.5f, 2.5f), -Main.rand.NextFloat(1.5f, 4f));
						spark.noGravity = false;
					}
				}
				if (SafeSpawn.TryNewDust(probe, 16, 8, DustID.Smoke, out Dust puff, 0f, -0.6f, 140, default, 1.2f)) {
					puff.noGravity = true;
				}
			}
			if (player.whoAmI == Main.myPlayer && (CogpunkClientConfig.Instance?.ScreenShake ?? true)) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(head, Vector2.UnitY, 2.5f, 8f, 10, 800f, "Cogpunk:Slam"));
			}
		}

		/// <summary>From <c>UseItemHitbox</c>: only while it comes down and recoils, the head's bounds (vanilla still cuts grass and
		/// pots with it); false: no hitbox this tick. The real test is <see cref="Hits"/>.</summary>
		public static bool Hitbox(Player player, in SlamShape shape, float scale, out Rectangle hitbox) {
			hitbox = default;
			float done = Done(player);
			if (done < HangEnd || done >= BounceEnd) {
				return false;
			}
			float facing = Angle(done, GroundAngle(player, shape, scale));
			Vector2 a = SwingPose.BladePoint(player, player.itemLocation, facing, shape.HeadStart * scale, 0f);
			Vector2 b = SwingPose.BladePoint(player, player.itemLocation, facing, shape.HeadEnd * scale, 0f);
			if (!MathSafety.IsFinite(a) || !MathSafety.IsFinite(b)) {
				return false;
			}
			float r = shape.HeadRadius * scale;
			int left = (int)(MathF.Min(a.X, b.X) - r), top = (int)(MathF.Min(a.Y, b.Y) - r);
			hitbox = new Rectangle(left, top, (int)(MathF.Abs(a.X - b.X) + 2f * r), (int)(MathF.Abs(a.Y - b.Y) + 2f * r));
			return true;
		}

		/// <summary>From <c>CanMeleeAttackCollideWithNPC</c>: the weapon as drawn, its shaft and head as two capsules, at this tick's
		/// angle and half a tick and a tick back (it turns ~30 degrees a tick coming down, and an enemy between two poses must not
		/// slip through).</summary>
		public static bool Hits(Player player, in SlamShape shape, float scale, Rectangle box) {
			float ground = GroundAngle(player, shape, scale);
			float now = Angle(Done(player), ground);
			float before = Angle(Done(player, 1), ground);
			return PoseHits(player, shape, now, scale, box) || PoseHits(player, shape, (now + before) * 0.5f, scale, box)
				|| PoseHits(player, shape, before, scale, box);
		}

		private static bool PoseHits(Player player, in SlamShape shape, float facing, float scale, Rectangle box) {
			Vector2 corner = Corner(player, shape, facing, scale, out _);
			Vector2 headA = SwingPose.BladePoint(player, corner, facing, shape.HeadStart * scale, 0f);
			Vector2 headB = SwingPose.BladePoint(player, corner, facing, shape.HeadEnd * scale, 0f);
			if (SwingPose.CapsuleHitsRect(headA, headB, shape.HeadRadius * scale, box)) {
				return true;
			}
			if (shape.ShaftRadius <= 0f) {
				return false;
			}
			Vector2 shaftA = SwingPose.BladePoint(player, corner, facing, shape.ShaftStart * scale, shape.ShaftBelow * scale);
			Vector2 shaftB = SwingPose.BladePoint(player, corner, facing, shape.HeadStart * scale, shape.ShaftBelow * scale);
			return SwingPose.CapsuleHitsRect(shaftA, shaftB, shape.ShaftRadius * scale, box);
		}
	}

	/// <summary>
	/// The slam's smear (<see cref="SlamSwing"/>; the Metal Wrench's own layer until 0.31.0): while the weapon comes down (<see
	/// cref="SlamSwing.HangEnd"/> to <see cref="SlamSwing.ImpactAt"/>, and a tick past the strike) it is drawn again where it was
	/// <see cref="Ghosts"/> ticks ago, fainter each tick back, under the real one.
	/// <para>Each ghost is the item sprite posed exactly as vanilla poses the held swing (decompiled
	/// <c>PlayerDrawLayers.DrawPlayer_27_HeldItem</c>: at <c>itemLocation</c>, origin at the corner, the item's scale and flip) at
	/// the slam's angle for that tick, so it needs no stored state: every client draws every player's from the synced use.</para>
	/// </summary>
	public sealed class SlamSmearLayer : PlayerDrawLayer
	{
		public const int Ghosts = 3;
		private static readonly float[] Opacity = { 0.42f, 0.26f, 0.12f };

		public override Position GetDefaultPosition() => new BeforeParent(PlayerDrawLayers.HeldItem);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			if (drawInfo.shadow != 0f || player.itemAnimation <= 0 || player.dead || player.frozen || player.HeldItem.ModItem is not ISlamWeapon
				|| player.HeldItem.useStyle != ItemUseStyleID.Swing) {
				return false;
			}
			float done = SlamSwing.Done(player);
			return done >= SlamSwing.HangEnd && done < SlamSwing.ImpactAt + 1f / Math.Max(1, player.itemAnimationMax);
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			Item item = player.HeldItem;
			if (item.ModItem is not ISlamWeapon slam || item.type <= ItemID.None || item.type >= TextureAssets.Item.Length) {
				return;
			}
			Main.instance.LoadItem(item.type);
			Texture2D texture = TextureAssets.Item[item.type].Value;
			SlamShape shape = slam.Slam;
			Vector2 origin = new(texture.Width * 0.5f - texture.Width * 0.5f * player.direction, player.gravDir == -1f ? 0f : texture.Height);
			float scale = player.GetAdjustedItemScale(item);
			float ground = SlamSwing.GroundAngle(player, shape, scale);
			Color light = Lighting.GetColor((int)((drawInfo.Position.X + player.width * 0.5f) / 16f), (int)((drawInfo.Position.Y + player.height * 0.5f) / 16f));
			for (int k = 0; k < Ghosts; k++) {
				float done = SlamSwing.Done(player, k + 1);
				if (done < SlamSwing.HangEnd) {
					break;                                     // nothing to trail before it starts down
				}
				Vector2 corner = SlamSwing.Corner(player, shape, SlamSwing.Angle(done, ground), scale, out float rotation);
				if (!MathSafety.IsFinite(corner)) {
					continue;
				}
				Vector2 location = drawInfo.Position + (corner - player.position);   // as PlayerDrawSet.ItemLocation is made
				Vector2 at = new((int)(location.X - Main.screenPosition.X), (int)(location.Y - Main.screenPosition.Y));
				drawInfo.DrawDataCache.Add(new DrawData(texture, at, null, item.GetAlpha(light) * Opacity[k], rotation, origin, scale, drawInfo.itemEffect));
			}
		}
	}
}
