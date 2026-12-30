using System;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>
	/// What else can be seen in his blackout (0.88.0, user: "make so the players eyes can still be seen during this blackout (just small eyes like raccon eyes on the dark), so they have a reference of
	/// position"): two small lights where a player's eyes are, looking at him, blinking now and then, wide open when he comes. In a team they have its colour. Drawn over the black by <see cref="MindScreen"/>,
	/// under his own eye; the few numbers they need are the players' own.
	/// </summary>
	public static class MindDark
	{
		private static readonly Color Shine = new(246, 236, 168);

		public static void DrawPlayers(SpriteBatch sb, float strength) {
			if (!MindArt.Ready || !MindSystem.TryGet(out LethalLearningMechanism mind)) {
				return;
			}
			LethalLearningMechanism other = MindSystem.TryGetCopy(out LethalLearningMechanismCopy copy) && copy.CurrentPhase == LethalLearningMechanism.Phase.Blackout ? copy : null;
			bool under = Main.LocalPlayer.gravDir == -1f;
			foreach (Player player in Main.ActivePlayers) {
				if (!player.dead && !player.ghost) {                              // at whichever of the two is nearer to them
					LethalLearningMechanism it = other != null && Vector2.DistanceSquared(other.NPC.Center, player.Center) < Vector2.DistanceSquared(mind.NPC.Center, player.Center) ? other : mind;
					DrawEyes(sb, player, it.NPC.Center, strength, under, it.ComesNow);
				}
			}
		}

		private static void DrawEyes(SpriteBatch sb, Player player, Vector2 him, float strength, bool under, bool coming) {
			Vector2 head = player.gravDir >= 0f ? player.Top + new Vector2(0f, 13f + player.gfxOffY) : player.Bottom - new Vector2(0f, 13f - player.gfxOffY), at = head - Main.screenPosition;
			if (under) {
				at.Y = Main.screenHeight - at.Y;                                  // vanilla turns the whole view for a player on the ceiling
			}
			if (at.X < -20f || at.Y < -20f || at.X > Main.screenWidth + 20f || at.Y > Main.screenHeight + 20f) {
				return;
			}
			// each blinks in a rhythm of their own
			int clock = (int)(Main.GameUpdateCount % 100000) + player.whoAmI * 37, lap = clock / 150, beat = clock % 150 - (int)(MindArt.Hash(lap, player.whoAmI) * 120f);
			bool hurt = player.immune && player.immuneTime > 0 && !player.immuneNoBlink;
			int tall = beat is >= 0 and < 7 && !coming ? beat is 0 or 6 ? 2 : 0 : hurt ? 2 : coming ? 10 : 6, wide = coming ? 8 : 6;
			if (tall == 0) {
				return;
			}
			Color light = player.team > 0 && player.team < Main.teamColor.Length ? Color.Lerp(Main.teamColor[player.team], Color.White, 0.45f) : Shine;
			bool mine = player.whoAmI == Main.myPlayer;
			at = MindArt.Snap(at + new Vector2(player.direction * 2f, 0f));
			MindArt.Halo(sb, at, mine ? 64f : 54f, light, (mine ? 0.40f : 0.28f) * strength);
			Vector2 to = him - head;
			float far = to.Length();
			Vector2 look = far > 1f ? new Vector2(MathF.Round(to.X / far), MathF.Round(to.Y / far * (under ? -1f : 1f))) : Vector2.Zero;
			for (int side = -1; side <= 1; side += 2) {
				float x = at.X + side * (wide + 2) * 0.5f + side * 2f - wide * 0.5f, y = at.Y - tall * 0.5f;
				if (tall < 6) {
					MindArt.Fill(sb, x, y, wide, tall, light * strength);
					continue;
				}
				MindArt.Fill(sb, x, y + 2f, wide, tall - 4, light * strength);                       // round: its corners are missing
				MindArt.Fill(sb, x + 2f, y, wide - 4, tall, light * strength);
				MindArt.Fill(sb, x + wide * 0.5f - 1f + look.X * 2f, y + tall * 0.5f - 1f + look.Y * 2f, 2f, 2f, Color.Black * strength);          // a pupil: it is him they look at
			}
		}
	}
}
