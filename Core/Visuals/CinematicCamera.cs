using System;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Core.Visuals
{
	/// <summary>
	/// Camera locks for cinematic moments ("the screen locks"): boss intros and boss deaths.
	/// <para>Client-side code calls <see cref="Request"/> every update with a world focus point and a strength in
	/// 0.1 (its own ease in/out); the strongest request of the current update wins and pulls
	/// <c>Main.screenPosition</c> towards it with a smoothstep, rounded to whole pixels. A request lives for one
	/// update, so a boss that dies, despawns or stops asking releases the camera on its own. While the game is
	/// paused the last request holds.</para>
	/// <para>Slow motion: a boss asks from its AI, and an active slow motion skips a held NPC's whole update on most ticks
	/// (four in five at <see cref="SlowMotion.ZoneSpeed"/>: <c>Hooks.SlowMotionHooks</c>). While a slow motion runs a request
	/// lasts <see cref="HeldGrace"/> ticks, and the focus, which only moves on the held boss's updates, is glided between them
	/// (<see cref="SlowFocusFollow"/> a frame).</para>
	/// </summary>
	public sealed class CinematicCamera : ModSystem
	{
		/// <summary>Ticks a request lasts while a slow motion runs: longer than any held gap (one update in five at the
		/// slowest, 0.2; up to one in ten for a world-wide one).</summary>
		public const int HeldGrace = 12;
		/// <summary>Of the way to the focus a frame while a slow motion runs (the focus steps every few ticks).</summary>
		public const float SlowFocusFollow = 0.25f;

		private static Vector2 focus;
		private static Vector2 smoothFocus;
		private static bool smoothSet;
		private static float strength;
		private static uint requestTick = uint.MaxValue;

		/// <summary>Ask for the camera this update. <paramref name="amount"/> 0.1 (0 = no lock).</summary>
		public static void Request(Vector2 worldFocus, float amount) {
			if (Main.dedServ || amount <= 0f || !MathSafety.IsFinite(worldFocus)) {
				return;
			}
			amount = Math.Min(1f, amount);
			uint now = Main.GameUpdateCount;
			if (requestTick != now || amount > strength) {
				requestTick = now;
				focus = worldFocus;
				strength = amount;
			}
		}

		/// <summary>
		/// 0.1 ease for a lock that lasts <paramref name="length"/> ticks: rises over the first <paramref
		/// name="easeIn"/> ticks, holds, and falls over the last <paramref name="easeOut"/>.
		/// </summary>
		public static float Envelope(float tick, float length, float easeIn, float easeOut) {
			if (tick < 0f || tick > length) {
				return 0f;
			}
			float a = easeIn > 0f ? tick / easeIn : 1f;
			float b = easeOut > 0f ? (length - tick) / easeOut : 1f;
			return MathHelper.Clamp(Math.Min(a, b), 0f, 1f);
		}

		public override void Unload() {
			requestTick = uint.MaxValue;
			smoothSet = false;
		}

		public override void OnWorldUnload() {
			requestTick = uint.MaxValue;
			smoothSet = false;
		}

		public override void ModifyScreenPosition() {
			if (Main.dedServ || Main.gameMenu || requestTick == uint.MaxValue) {
				smoothSet = false;
				return;
			}
			bool slowed = SlowMotion.AnyActive;
			uint grace = slowed ? (uint)HeldGrace : 1u;
			if (!Main.gamePaused && Main.GameUpdateCount - requestTick > grace) {
				requestTick = uint.MaxValue;               // nobody asked lately: release
				smoothSet = false;
				return;
			}
			if (!smoothSet || !MathSafety.IsFinite(smoothFocus)) {
				smoothFocus = focus;
				smoothSet = true;
			}
			smoothFocus = slowed ? Vector2.Lerp(smoothFocus, focus, SlowFocusFollow) : focus;
			float eased = strength * strength * (3f - 2f * strength);   // smoothstep
			Vector2 target = smoothFocus - new Vector2(Main.screenWidth, Main.screenHeight) * 0.5f;
			Main.screenPosition = Vector2.Lerp(Main.screenPosition, target, eased);
			Main.screenPosition = new Vector2(MathF.Round(Main.screenPosition.X), MathF.Round(Main.screenPosition.Y));
		}
	}
}
