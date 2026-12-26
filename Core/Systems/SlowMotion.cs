using System;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Core.Systems
{
	/// <summary>
	/// Short slow motions, for the whole world or for a region of it.
	/// <para>The speed curve: each slow motion eases from full speed down to its slowest over <see
	/// cref="EaseInTicks"/>, holds, then eases back up to full speed over its last <see cref="EaseOutTicks"/> (<see
	/// cref="Speed"/>, a smoothstep both ways). Each has its own clock (an accumulator: an entity updates on the
	/// ticks where it passes 1), so the held ticks fall evenly. The other half of the smoothness is drawn: between
	/// two of its updates a held entity is drawn where its last step would have taken it by now (<see
	/// cref="Visuals.SlowMotionSmoothing"/>, clients only), so it glides instead of jumping every few frames.</para>
	/// The tick-skipping lives in <see cref="Hooks.SlowMotionHooks"/> (<see cref="ShouldUpdate"/>); projectiles in
	/// <see cref="CogpunkSets.IgnoresSlowMotion"/> keep full speed (the effect that started it), and so does an NPC that
	/// renews its exemption every tick (<see cref="ExemptNPC"/>: Bezorro while he marks his dashes, 0.46.0).
	/// <para>Nothing can stick: every length is capped at <see cref="MaxTicks"/>, counted down every world tick
	/// before anything updates (<c>PreUpdatePlayers</c>, the first hook of <c>Main.DoUpdateInWorld</c>, decompiled),
	/// everything is cleared with the world, a new world-wide one is refused while one runs or for <see
	/// cref="Refractory"/> ticks after it, and zones are a fixed array (a full array refuses a new zone). An
	/// exemption lasts at most <see cref="MaxExemptTicks"/> ticks past its last renewal, in a fixed array too.</para>
	/// </summary>
	public sealed class SlowMotion : ModSystem
	{
		/// <summary>The longest slow motion: 90 ticks since 0.46.0 (Bezorro's marked dashes, user, 2026-12-16: "a 1.5 second slow
		/// mo"); every other caller asks for 60 or less.</summary>
		public const int MaxTicks = 90;
		public const int Refractory = 60;
		public const int MaxZones = 4;
		public const int MaxExempt = 4;
		public const int MaxExemptTicks = 4;
		/// <summary>The zones' slowest speed: 80% slower, the same as the Metal Wrench's (Cogpunk's slow motion).</summary>
		public const float ZoneSpeed = 0.2f;
		/// <summary>Real ticks from full speed down to the slowest (a quick drop).</summary>
		public const int EaseInTicks = 5;
		public const int EaseOutTicks = 15;

		// the world-wide one
		private static int length, age;
		private static int cooldown;
		private static float slowest = 1f;
		private static float accumulator;

		// the zones
		private static readonly Vector2[] zoneCenter = new Vector2[MaxZones];
		private static readonly Vector2[] zoneHalf = new Vector2[MaxZones];
		private static readonly int[] zoneLength = new int[MaxZones];
		private static readonly int[] zoneAge = new int[MaxZones];
		private static readonly float[] zoneAccumulator = new float[MaxZones];
		private static readonly bool[] zoneOn = new bool[MaxZones];          // the zone applies this tick
		private static readonly bool[] zoneUpdate = new bool[MaxZones];      // its entities update this tick
		private static bool zonesOn;                                         // any zone applies this tick
		private static bool worldOn;                                         // the world-wide one applies this tick

		// the NPCs that keep full speed (their slot, and the world tick their exemption runs out)
		private static readonly int[] exemptNpc = { -1, -1, -1, -1 };
		private static readonly uint[] exemptUntil = new uint[MaxExempt];

		/// <summary>False on a tick where every entity holds still (read by the hooks).</summary>
		public static bool UpdateThisTick { get; private set; } = true;

		/// <summary>A world-wide slow motion is running.</summary>
		public static bool Active => age < length;

		/// <summary>A zone applies this tick.</summary>
		public static bool ZonesActive => zonesOn;

		/// <summary>Anything slows this tick (the hooks record the entities' steps for the drawn glide only then).</summary>
		public static bool AnyActive => worldOn || zonesOn;

		/// <summary>Counts the slow motions that began while none was running (the drawn glide only uses steps noted in the
		/// current one, never a stale step from an earlier one).</summary>
		public static int Episode { get; private set; }

		/// <summary>A world-wide slow motion or a zone has ticks left (started, maybe not yet applied).</summary>
		private static bool Running() {
			if (age < length) {
				return true;
			}
			for (int k = 0; k < MaxZones; k++) {
				if (zoneAge[k] < zoneLength[k]) {
					return true;
				}
			}
			return false;
		}

		/// <summary>How fast time runs (1 full speed) <paramref name="tick"/> real ticks into a slow motion of
		/// <paramref name="total"/> ticks whose slowest is <paramref name="min"/>: a smoothstep down over
		/// <see cref="EaseInTicks"/>, the slowest, a smoothstep back up over the last <see cref="EaseOutTicks"/> (a short one
		/// shares its length between the two).</summary>
		public static float Speed(int tick, int total, float min) {
			if (total <= 0 || tick >= total) {
				return 1f;
			}
			int easeIn = Math.Min(EaseInTicks, total / 3), easeOut = Math.Min(EaseOutTicks, total - easeIn);
			float t;
			if (tick < easeIn) {
				t = 1f - (tick + 1f) / (easeIn + 1f);
			}
			else if (tick >= total - easeOut) {
				t = (tick - (total - easeOut) + 1f) / (easeOut + 1f);
			}
			else {
				return min;
			}
			t = t * t * (3f - 2f * t);
			return min + (1f - min) * t;
		}

		/// <summary>Starts a world-wide slow motion of <paramref name="ticks"/> real ticks whose slowest is <paramref name="speed"/>
		/// (0.2 = 80% slower); false while one runs or just ran.</summary>
		public static bool Start(int ticks, float speed) {
			if (age < length || cooldown > 0 || ticks <= 0 || !(speed > 0f) || speed >= 1f) {
				return false;
			}
			if (!Running()) {
				Episode++;
			}
			length = Math.Min(ticks, MaxTicks);
			age = 0;
			slowest = speed;
			accumulator = 0f;
			return true;
		}

		/// <summary>Starts a slow motion of <paramref name="ticks"/> real ticks (capped at <see cref="MaxTicks"/>) for entities
		/// within <paramref name="halfSize"/> of <paramref name="center"/> (world px); false when the numbers are bad or every
		/// zone is in use. A zone over a spot that already has one running merely runs to the longer end.</summary>
		public static bool StartZone(Vector2 center, Vector2 halfSize, int ticks) {
			if (ticks <= 0 || !float.IsFinite(center.X) || !float.IsFinite(center.Y) || !(halfSize.X > 0f) || !(halfSize.Y > 0f)) {
				return false;
			}
			ticks = Math.Min(ticks, MaxTicks);
			int free = -1;
			for (int k = 0; k < MaxZones; k++) {
				bool running = zoneAge[k] < zoneLength[k];
				if (running && Vector2.DistanceSquared(zoneCenter[k], center) < 16f * 16f) {
					zoneLength[k] = Math.Min(MaxTicks, Math.Max(zoneLength[k], zoneAge[k] + ticks));   // the same spot told twice
					return true;
				}
				if (free < 0 && !running) {
					free = k;
				}
			}
			if (free < 0) {
				return false;
			}
			if (!Running()) {
				Episode++;
			}
			zoneCenter[free] = center;
			zoneHalf[free] = halfSize;
			zoneLength[free] = ticks;
			zoneAge[free] = 0;
			zoneAccumulator[free] = 0f;
			return true;
		}

		/// <summary>Guaranteed zone trigger for major events (such as landing the killing blow on a boss): upgrades an existing
		/// nearby zone, claims a free slot, or reclaims the oldest active zone slot if all <see cref="MaxZones"/> are busy.</summary>
		public static bool ForceZone(Vector2 center, Vector2 halfSize, int ticks) {
			if (ticks <= 0 || !float.IsFinite(center.X) || !float.IsFinite(center.Y) || !(halfSize.X > 0f) || !(halfSize.Y > 0f)) {
				return false;
			}
			ticks = Math.Min(ticks, MaxTicks);
			if (StartZone(center, halfSize, ticks)) {
				return true;
			}
			int steal = 0;
			int leastLeft = int.MaxValue;
			for (int k = 0; k < MaxZones; k++) {
				int rem = zoneLength[k] - zoneAge[k];
				if (rem < leastLeft) {
					leastLeft = rem;
					steal = k;
				}
			}
			zoneCenter[steal] = center;
			zoneHalf[steal] = halfSize;
			zoneLength[steal] = ticks;
			zoneAge[steal] = 0;
			zoneAccumulator[steal] = 0f;
			return true;
		}

		/// <summary>The zone holding an entity whose centre is at <paramref name="position"/> this tick (the first that contains
		/// it), or -1.</summary>
		private static int ZoneAt(Vector2 position) {
			for (int k = 0; k < MaxZones; k++) {
				if (zoneOn[k] && Math.Abs(position.X - zoneCenter[k].X) <= zoneHalf[k].X && Math.Abs(position.Y - zoneCenter[k].Y) <= zoneHalf[k].Y) {
					return k;
				}
			}
			return -1;
		}

		/// <summary>Should an entity whose centre is at <paramref name="position"/> update this tick? (The hooks ask.)</summary>
		public static bool ShouldUpdate(Vector2 position) {
			if (!UpdateThisTick) {
				return false;
			}
			if (!zonesOn) {
				return true;
			}
			int k = ZoneAt(position);
			return k < 0 || zoneUpdate[k];
		}

		/// <summary>
		/// NPC <paramref name="whoAmI"/> keeps full speed through every slow motion for the next <paramref name="ticks"/> world
		/// ticks (at most <see cref="MaxExemptTicks"/>). Call it every tick it should hold, from the NPC's own update on every
		/// side: an exempt NPC updates, so it can renew it, and an exemption nobody renews runs out by itself (a dead or reused
		/// slot keeps nothing). A full array refuses a new one (the NPC is then slowed like the rest, never a crash).
		/// </summary>
		public static void ExemptNPC(int whoAmI, int ticks) {
			if (whoAmI < 0 || whoAmI >= Main.maxNPCs || ticks <= 0) {
				return;
			}
			uint now = Main.GameUpdateCount;
			uint until = now + (uint)Math.Min(ticks, MaxExemptTicks);
			int free = -1;
			for (int k = 0; k < MaxExempt; k++) {
				if (exemptNpc[k] == whoAmI) {
					exemptUntil[k] = until;
					return;
				}
				if (free < 0 && (exemptNpc[k] < 0 || exemptUntil[k] <= now)) {
					free = k;
				}
			}
			if (free >= 0) {
				exemptNpc[free] = whoAmI;
				exemptUntil[free] = until;
			}
		}

		/// <summary>
		/// How fast time runs this tick for something whose centre is at <paramref name="position"/>: 1 at full speed, the
		/// world-wide slow motion's or the zone's current speed otherwise (the slower of the two). An exempt NPC that should
		/// still look slowed advances its animation clock by this (Bezorro's draw stance while he marks, 0.47.0).
		/// </summary>
		public static float SpeedAt(Vector2 position) {
			float speed = 1f;
			if (worldOn) {
				speed = Math.Min(speed, Speed(Math.Max(0, age - 1), length, slowest));
			}
			if (zonesOn) {
				int k = ZoneAt(position);
				if (k >= 0) {
					speed = Math.Min(speed, Speed(Math.Max(0, zoneAge[k] - 1), zoneLength[k], ZoneSpeed));
				}
			}
			return speed;
		}

		/// <summary>Does NPC <paramref name="whoAmI"/> keep full speed this tick (<see cref="ExemptNPC"/>)?</summary>
		public static bool IsExemptNPC(int whoAmI) {
			uint now = Main.GameUpdateCount;
			for (int k = 0; k < MaxExempt; k++) {
				if (exemptNpc[k] == whoAmI && now < exemptUntil[k]) {
					return true;
				}
			}
			return false;
		}

		/// <summary>
		/// How far (0.1 of a step) an entity at <paramref name="position"/> is from its last update towards its next
		/// one while a slow motion holds it (0: it updates every tick). The drawn glide moves it this much of its last
		/// step.
		/// </summary>
		public static float HeldFraction(Vector2 position) {
			if (worldOn) {
				return accumulator;
			}
			if (!zonesOn) {
				return 0f;
			}
			int k = ZoneAt(position);
			return k < 0 ? 0f : zoneAccumulator[k];
		}

		/// <summary>How much longer than usual something may go between two of its updates while a slow motion runs: at <see cref="ZoneSpeed"/> it updates
		/// once in five ticks.</summary>
		private const uint HeldTicks = 12;

		/// <summary>
		/// Whether something that marks the world tick (<c>Main.GameUpdateCount</c>) from its own update marked one in the last <paramref name="ticks"/>. While a
		/// slow motion runs it marks one in five: a plain count of ticks takes it for gone in between, so its light, its haze or its hold goes out and
		/// comes back (0.79.0). For an NPC others ask about, use <see cref="Templates.Sighting{T}"/>.
		/// </summary>
		public static bool Lately(uint marked, uint ticks) => Main.GameUpdateCount - marked <= (AnyActive ? ticks + HeldTicks : ticks);

		/// <summary>The viewer's screen centre (the dust's test).</summary>
		public static Vector2 ViewCenter => Main.screenPosition + new Vector2(Main.screenWidth * 0.5f, Main.screenHeight * 0.5f);

		/// <summary>Should the dust update this tick? Dust is updated all at once (vanilla <c>Dust.UpdateDust</c>), so it follows
		/// the zone round the viewer's screen centre (clients; the server has no dust).</summary>
		public static bool DustShouldUpdate() {
			if (!UpdateThisTick) {
				return false;
			}
			if (!zonesOn || Main.dedServ) {
				return true;
			}
			return ShouldUpdate(ViewCenter);
		}

		public override void PreUpdatePlayers() {
			worldOn = age < length;
			if (!worldOn) {
				UpdateThisTick = true;
				if (cooldown > 0) {
					cooldown--;
				}
			}
			else {
				accumulator += Speed(age, length, slowest);
				age++;
				UpdateThisTick = accumulator >= 1f;
				if (UpdateThisTick) {
					accumulator -= 1f;
				}
				if (age >= length) {
					cooldown = Refractory;
				}
			}
			bool any = false;
			for (int k = 0; k < MaxZones; k++) {
				zoneOn[k] = zoneAge[k] < zoneLength[k];             // a zone in its last tick still holds this one
				if (!zoneOn[k]) {
					zoneUpdate[k] = true;
					continue;
				}
				any = true;
				zoneAccumulator[k] += Speed(zoneAge[k], zoneLength[k], ZoneSpeed);
				zoneAge[k]++;
				zoneUpdate[k] = zoneAccumulator[k] >= 1f;
				if (zoneUpdate[k]) {
					zoneAccumulator[k] -= 1f;
				}
			}
			zonesOn = any;
		}

		private static void Clear() {
			length = 0;
			age = 0;
			cooldown = 0;
			slowest = 1f;
			accumulator = 0f;
			worldOn = false;
			UpdateThisTick = true;
			for (int k = 0; k < MaxZones; k++) {
				zoneLength[k] = 0;
				zoneAge[k] = 0;
				zoneAccumulator[k] = 0f;
				zoneOn[k] = false;
				zoneUpdate[k] = true;
			}
			zonesOn = false;
			for (int k = 0; k < MaxExempt; k++) {
				exemptNpc[k] = -1;
				exemptUntil[k] = 0;
			}
		}

		public override void ClearWorld() => Clear();

		public override void OnWorldUnload() => Clear();

		public override void Unload() => Clear();
	}
}
