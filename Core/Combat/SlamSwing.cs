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
		/// <summary>Its colours, its crescent and its blow (0.92.0).</summary>
		public readonly SlamLook Look;
		/// <summary>How far under the blade's line the head reaches where it meets the ground (px): its radius, unless it sticks out further on that side than it hits (0.92.0, the Amber Hammer's slab).</summary>
		public readonly float Lands;

		public SlamShape(float grip, float headStart, float headEnd, float headRadius, float shaftStart, float shaftBelow, float shaftRadius,
			int impactDust, SlamLook look = null, float lands = 0f) {
			Grip = grip;
			HeadStart = headStart;
			HeadEnd = headEnd;
			HeadRadius = headRadius;
			ShaftStart = shaftStart;
			ShaftBelow = shaftBelow;
			ShaftRadius = shaftRadius;
			ImpactDust = impactDust;
			Look = look ?? SlamLook.Steel;
			Lands = lands > 0f ? lands : headRadius;
		}

		/// <summary>A wheel for a head: its middle and its radius, no length to speak of.</summary>
		public bool Round => HeadEnd - HeadStart < 8f;
	}

	/// <summary>A melee weapon swung as <see cref="SlamSwing"/>'s overhead slam; <see cref="SlamTrailLayer"/> draws what trails it.</summary>
	public interface ISlamWeapon
	{
		SlamShape Slam { get; }

		/// <summary>The shape in this player's hands (the Amber Hammer's research changes it).</summary>
		SlamShape ShapeFor(Player player) => Slam;

		/// <summary>Whether this use is the slam (the Amber Hammer's right click is a throw).</summary>
		bool Slams(Player player) => player.HeldItem.useStyle == ItemUseStyleID.Swing;

		/// <summary>It has a layer of its own that draws it and its copies.</summary>
		bool DrawsItself => false;
	}

	/// <summary>
	/// The overhead slam: the Metal Wrench's since 2026-11-05b, the Macuahuitl's and the Jade Macuahuitl's since 0.31.0 (user,
	/// 2026-12-09: "the macuhatil weapons should use slam attack animation now (like the wrench)"). The weapon keeps vanilla's
	/// swing style (true melee: flasks, the Magma Stone, melee speed) and calls these from its hooks: <see cref="TurnToCursor"/>
	/// from <c>UseItem</c>, <see cref="Pose"/> from <c>UseStyle</c>, <see cref="Hitbox"/> from <c>UseItemHitbox</c> and <see
	/// cref="Hits"/> from <c>CanMeleeAttackCollideWithNPC</c>.
	/// <para>The curve is a function of how far the use has run (<see cref="Done"/>: attack speed scales it): heaved up and
	/// behind the head, a little too far and back (<see cref="LiftEnd"/>), a held beat in which it is drawn back further (<see
	/// cref="HangEnd"/>), brought down to the foot line (<see cref="ImpactAt"/>, eased in), stuck in the ground for a moment and
	/// off it again (<see cref="BounceEnd"/>), a second, smaller bounce (<see cref="SettleEnd"/>), then rest. The ground angle is where the
	/// head's lower edge meets the floor (<see cref="GroundAngle"/>), so a longer weapon lands flatter and further out. One-shot
	/// effects (the whoosh, the strike) fire when the use crosses a mark: once a swing, on every client, from the synced use.
	/// It turns only to the cursor's side, never to its angle: the strike is the foot line (the directional-swing rule's one
	/// exception, docs in the cogpunk-dev skill, section 3.3).</para>
	/// </summary>
	public static class SlamSwing
	{
		// fractions of the use; angles in the facing frame (radians, 0 ahead, + down)
		public const float LiftEnd = 0.2f, HangEnd = 0.26f, ImpactAt = 0.42f, BounceEnd = 0.54f, SettleEnd = 0.64f;
		public const float RaisedAngle = -2.7f;           // up and behind the head
		public const float HangDrift = 0.16f;             // the wind-up's last inch further back
		public const float StuckEnd = 0.445f, Sunk = 0.035f;   // it stays in the ground for a moment, this much deeper
		public const float BounceLift = 0.2f, SecondLift = 0.06f;   // the recoil off the ground, and the last of it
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
			float below = 3f + shape.Lands * scale;
			float drop = (player.gravDir == -1f ? player.MountedCenter.Y - player.position.Y : player.position.Y + player.height - player.MountedCenter.Y) + 2f;
			float r = MathF.Sqrt(reach * reach + below * below);
			float angle = MathF.Asin(MathHelper.Clamp(drop / Math.Max(1f, r), -1f, 1f)) - MathF.Atan2(below, reach);
			return float.IsFinite(angle) ? MathHelper.Clamp(angle, RestMin, RestMax) : 0f;
		}

		/// <summary>The slam's facing-frame angle at <paramref name="done"/> of the use, landing on <paramref name="ground"/>.</summary>
		public static float Angle(float done, float ground) {
			if (done < LiftEnd) {
				float u = SwingPose.Phase(done, 0f, LiftEnd) - 1f;
				return MathHelper.Lerp(ground, RaisedAngle, 1f + 1.9f * u * u * u + 0.9f * u * u);      // over its mark by a twentieth, and back
			}
			if (done < HangEnd) {
				return RaisedAngle - HangDrift * SwingPose.Phase(done, LiftEnd, HangEnd);
			}
			if (done < ImpactAt) {
				return MathHelper.Lerp(RaisedAngle - HangDrift, ground, SwingPose.EaseInCubic(SwingPose.Phase(done, HangEnd, ImpactAt)));
			}
			if (done < StuckEnd) {
				return ground + Sunk;
			}
			if (done < BounceEnd) {
				return ground - BounceLift * MathF.Sin(MathHelper.Pi * SwingPose.Phase(done, StuckEnd, BounceEnd));
			}
			if (done < SettleEnd) {
				return ground - SecondLift * MathF.Sin(MathHelper.Pi * SwingPose.Phase(done, BounceEnd, SettleEnd));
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
		/// in the hand) and, on clients, plays the whoosh as it comes down and the strike as it lands (<paramref name="power"/>: how much of
		/// one, <see cref="SlamArt.Strike"/>).</summary>
		public static void Pose(Player player, in SlamShape shape, float scale, float power = 1f) {
			player.attackCD = 0;                                       // whoever else is under it this tick (SlamHitsEverybody)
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
				Impact(player, shape, facing, scale, power);
			}
		}

		/// <summary>Clients: the head strikes the foot line. On the ground: the ground jumps and light stands up off it (<see
		/// cref="SlamArt.Strike"/>), the ground's own dust (vanilla's <c>Collision.HitTiles</c>), the weapon's sparks and a puff, a heavy thud, a small punch of the swinger's camera (behind
		/// the Screen Shake option); in the air: a whiff. <c>Collision.SolidCollision</c> and <c>HitTiles</c> clamp their tile
		/// ranges to the world (decompiled), so a swing at the world's edge is safe.</summary>
		private static void Impact(Player player, in SlamShape shape, float facing, float scale, float power) {
			Vector2 head = SwingPose.BladePoint(player, player.itemLocation, facing, shape.HeadEnd * scale * 0.85f, shape.HeadRadius * scale * 0.6f);
			if (shape.Round) {
				head = SwingPose.BladePoint(player, player.itemLocation, facing, shape.HeadEnd * scale, 0f) + new Vector2(0f, player.gravDir * (shape.Lands * scale - 2f));
			}
			Vector2 probe = new(head.X - 8f, head.Y - 4f);
			if (!MathSafety.IsFinite(probe)) {
				return;
			}
			if (!Collision.SolidCollision(probe, 16, 12, true)) {
				SoundEngine.PlaySound(WhiffSound, head);
				return;
			}
			SoundEngine.PlaySound(ThudSound, head);
			if (player.gravDir > 0f) {
				SlamArt.Strike(shape.Look, head, power);
			}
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

		/// <summary>Whether a round head brought down to <paramref name="facing"/> has something solid under it (0.85.0, the Cogwrench: on the ground, or through the air).</summary>
		public static bool StrikesGround(Player player, in SlamShape shape, float facing, float scale) {
			Vector2 middle = SwingPose.BladePoint(player, player.itemLocation, facing, shape.HeadEnd * scale, 0f);
			float r = shape.HeadRadius * scale;
			Vector2 at = new(middle.X - 10f, player.gravDir == -1f ? middle.Y - r - 8f : middle.Y);
			return MathSafety.IsFinite(at) && Collision.SolidCollision(at, 20, (int)(r + 8f), true);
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
	/// A slam strikes everybody under it, in the same blow (0.93.0, user: "make so the other slam weapons also hit every enemy on the hit zone otherwise the weapon ins unusable unless on bosses"; the Amber Hammer's
	/// alone since 0.92.0). Vanilla holds a swing back for a third of its length after each enemy it hits (decompiled <c>Player.ProcessHitAgainstNPC</c>: <c>ApplyAttackCooldown</c> at its end, asked again for
	/// the next enemy in the same loop), longer than a slam is down: only the first of them was ever hurt. While somebody slams, that wait isn't set. Each enemy is still struck once a slam (vanilla's own
	/// <c>SetMeleeHitCooldown</c>, as long as the swing). Should the hook fail, <see cref="SlamSwing.Pose"/> clears the wait each tick, and a slam strikes one of them a tick.
	/// </summary>
	public sealed class SlamHitsEverybody : ModSystem
	{
		public override void Load() {
			try {
				On_Player.ApplyAttackCooldown += Wait;
			}
			catch (Exception e) {
				SafeLog.Error("Slam.HitsEverybody", e);
			}
		}

		private static void Wait(On_Player.orig_ApplyAttackCooldown orig, Player self) {
			if (self.HeldItem?.ModItem is ISlamWeapon slam && slam.Slams(self)) {
				self.attackCD = 0;
				return;
			}
			orig(self);
		}
	}

	/// <summary>
	/// What is seen of a slam round the weapon itself (0.92.0): a glint on its head at the top of the wind-up; as it comes down a <b>phantom crescent</b> behind the head (the mod's rule for melee swings), in the
	/// weapon's own colours (<see cref="SlamLook"/>), whose tail catches up with the blow for a moment after it has landed (<see cref="TailLag"/>: the way down itself takes five ticks); and two fading copies of
	/// the weapon where it was a tick and two ago.
	/// <para>Everything is reckoned from the slam's own curve at this tick and earlier ones, so it needs no stored state: every client draws every player's from the synced use. The copies are posed exactly as
	/// vanilla poses the held swing (decompiled <c>PlayerDrawLayers.DrawPlayer_27_HeldItem</c>). A weapon that draws itself (<see cref="ISlamWeapon.DrawsItself"/>) draws its own copies.</para>
	/// </summary>
	public sealed class SlamTrailLayer : PlayerDrawLayer
	{
		public const int Ghosts = 2;
		public const float TailLag = 0.13f, Strength = 0.85f, FirstGlint = 0.17f;
		private const float ArmLength = 10f;                      // the hand is this far out along the blade's line (SlamSwing.GroundAngle)
		private static readonly float[] Opacity = { 0.36f, 0.18f };

		public override Position GetDefaultPosition() => new BeforeParent(PlayerDrawLayers.HeldItem);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			if (drawInfo.shadow != 0f || player.itemAnimation <= 0 || player.dead || player.frozen || player.HeldItem.ModItem is not ISlamWeapon slam || !slam.Slams(player)) {
				return false;
			}
			float done = SlamSwing.Done(player);
			return done >= FirstGlint && done < SlamSwing.ImpactAt + TailLag;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			Item item = player.HeldItem;
			if (item.ModItem is not ISlamWeapon slam || item.type <= ItemID.None || item.type >= TextureAssets.Item.Length) {
				return;
			}
			SlamShape shape = slam.ShapeFor(player);
			float scale = player.GetAdjustedItemScale(item), ground = SlamSwing.GroundAngle(player, shape, scale), done = SlamSwing.Done(player);
			if (done < SlamSwing.HangEnd) {
				if (!slam.DrawsItself) {                             // one that can be held up there glints when it is ready, not before
					DrawGlint(ref drawInfo, player, shape, scale, SlamSwing.Angle(done, ground), (done - FirstGlint) / (SlamSwing.HangEnd - FirstGlint));
				}
				return;
			}
			DrawCrescent(ref drawInfo, player, shape, scale, done, ground);
			if (slam.DrawsItself || done >= SlamSwing.ImpactAt + 1f / Math.Max(1, player.itemAnimationMax)) {
				return;
			}
			Main.instance.LoadItem(item.type);
			Texture2D texture = TextureAssets.Item[item.type].Value;
			Vector2 origin = new(texture.Width * 0.5f - texture.Width * 0.5f * player.direction, player.gravDir == -1f ? 0f : texture.Height);
			Color light = Lighting.GetColor((int)((drawInfo.Position.X + player.width * 0.5f) / 16f), (int)((drawInfo.Position.Y + player.height * 0.5f) / 16f));
			for (int k = Ghosts - 1; k >= 0; k--) {
				float then = SlamSwing.Done(player, k + 1);
				if (then < SlamSwing.HangEnd) {
					continue;                                  // nothing to trail before it starts down
				}
				Vector2 corner = SlamSwing.Corner(player, shape, SlamSwing.Angle(then, ground), scale, out float rotation);
				if (MathSafety.IsFinite(corner)) {
					drawInfo.DrawDataCache.Add(new DrawData(texture, OnScreen(ref drawInfo, player, corner), null, item.GetAlpha(light) * Opacity[k], rotation, origin, scale, drawInfo.itemEffect));
				}
			}
		}

		/// <summary>A place in the world, where the held item's layer would draw it (as <c>PlayerDrawSet.ItemLocation</c> is made).</summary>
		private static Vector2 OnScreen(ref PlayerDrawSet drawInfo, Player player, Vector2 world) {
			Vector2 at = drawInfo.Position + (world - player.position) - Main.screenPosition;
			return new Vector2((int)at.X, (int)at.Y);
		}

		private static void DrawCrescent(ref PlayerDrawSet drawInfo, Player player, in SlamShape shape, float scale, float done, float ground) {
			SlamLook look = shape.Look;
			if (look?.Sheet?.IsLoaded != true) {
				return;
			}
			Texture2D sheet = look.Sheet.Value;
			int pitch = sheet.Height / SlamArtData.Spans, high = pitch - SlamArtData.Gap, wide = sheet.Width - SlamArtData.Gap;
			float head = SlamSwing.Angle(Math.Min(done, SlamSwing.ImpactAt), ground), tail = SlamSwing.Angle(Math.Max(SlamSwing.HangEnd, done - TailLag), ground);
			int span = (int)MathF.Round(MathHelper.ToDegrees(head - tail) / SlamArtData.Step);
			if (span < 1 || high < 12) {
				return;
			}
			span = Math.Min(span, SlamArtData.Spans);
			Vector2 way = SwingPose.BladeDirection(player, head);
			SwingPose.Compute(player, head, out Vector2 hand, out _);
			Vector2 shoulder = hand - way * ArmLength;
			if (!MathSafety.IsFinite(shoulder)) {
				return;
			}
			bool mirrored = player.direction * player.gravDir < 0f;              // it comes round the other way on the screen
			float left = done <= SlamSwing.ImpactAt ? 1f : 1f - (done - SlamSwing.ImpactAt) / TailLag;
			Vector2 pivot = new(wide * 0.5f, high - 8f);                          // the generator's: the middle, four art px over the bottom edge
			drawInfo.DrawDataCache.Add(new DrawData(sheet, OnScreen(ref drawInfo, player, shoulder), new Rectangle(0, (span - 1) * pitch, wide, high), new Color(255, 255, 255, 0) * (Strength * left),
				MathF.Atan2(way.Y, way.X), mirrored ? new Vector2(pivot.X, high - pivot.Y) : pivot, scale / look.TrailScale, mirrored ? SpriteEffects.FlipVertically : SpriteEffects.None));
		}

		private static void DrawGlint(ref PlayerDrawSet drawInfo, Player player, in SlamShape shape, float scale, float angle, float t) {
			Texture2D star = SlamArt.Glint;
			if (star == null || shape.Look == null || Configs.CogpunkClientConfig.Instance?.ReduceFlashing == true) {
				return;
			}
			Vector2 corner = SlamSwing.Corner(player, shape, angle, scale, out _);
			Vector2 head = SwingPose.BladePoint(player, corner, angle, shape.HeadEnd * scale * 0.94f, 0f);
			if (!MathSafety.IsFinite(head)) {
				return;
			}
			int frame = Math.Clamp((int)(t * SlamArtData.GlintFrames), 0, SlamArtData.GlintFrames - 1);
			Color tint = Color.Lerp(shape.Look.Tint, Color.White, 0.4f);
			tint.A = 0;
			drawInfo.DrawDataCache.Add(new DrawData(star, OnScreen(ref drawInfo, player, head), new Rectangle(0, frame * (SlamArtData.Glint + SlamArtData.Gap), SlamArtData.Glint, SlamArtData.Glint), tint, 0f,
				new Vector2(SlamArtData.Glint * 0.5f), 1f, SpriteEffects.None));
		}
	}

	/// <summary>Whoever slams while they stand still plants their feet apart for it (0.92.0). Seen only: every client sets its own picture of them, which vanilla sets anew each tick.</summary>
	public sealed class SlamStancePlayer : ModPlayer
	{
		private const int FeetApart = 17;                          // a frame of vanilla's walk with both feet on the ground and no bob

		public override void ModifyDrawInfo(ref PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			if (player.itemAnimation <= 0 || player.velocity != Vector2.Zero || player.mount.Active || player.sitting.isSitting || player.dead || player.HeldItem.ModItem is not ISlamWeapon slam || !slam.Slams(player)
				|| player.legFrame.Y != 0) {
				return;
			}
			float done = SlamSwing.Done(player);
			if (done is > 0.06f and < 0.72f) {
				player.legFrame.Y = player.legFrame.Height * FeetApart;
			}
		}
	}
}
